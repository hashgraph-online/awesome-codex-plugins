// Local MP4 snapshots only. The adapter supplies verified scope, never file
// arguments. Nothing here issues a tool receipt or authorizes transmission.
import { createHash, randomBytes } from "node:crypto";
import { homedir } from "node:os";
import { isAbsolute, relative, resolve, sep } from "node:path";
import { openVault, transaction } from "./database.ts";
import { checkProject, pinProject, readProjectMp4, type ProjectRoot } from "./source.ts";
import type { MediaProject, MediaScope } from "./types.ts";
import { probeVideo, type VideoInfo } from "./video-decode.ts";

const MiB = 1024 ** 2;
export const videoLimits = Object.freeze({
  threadBytes: 256 * MiB, totalBytes: 1024 * MiB, groupBytes: 128 * MiB, groupItems: 8,
});
type Limits = Record<keyof typeof videoLimits, number>;
export type VideoScope = MediaScope & { epoch: string };
export type VideoVersion = {
  version: string; file: string; revision: number; cutoff: number;
  at: number; bytes: number; info: VideoInfo;
};
type Track = { project: string; owner: string; branch: string };
type Indexed = Omit<VideoVersion, "info"> & { hash: string; info: string };
type Capture = { raw: Buffer; info: string; hash: string };
const columns = "version,file,revision,cutoff,at,bytes,info,hash";
const tables = `
CREATE TABLE versions (
  seq INTEGER PRIMARY KEY, project TEXT NOT NULL, branch TEXT NOT NULL, file TEXT NOT NULL,
  revision INTEGER NOT NULL, version TEXT UNIQUE NOT NULL, cutoff INTEGER NOT NULL,
  at INTEGER NOT NULL, bytes INTEGER NOT NULL, info TEXT NOT NULL, hash TEXT NOT NULL,
  UNIQUE(branch,file,revision), FOREIGN KEY(branch,hash) REFERENCES blobs(branch,hash)
) STRICT;
CREATE INDEX timeline ON versions(branch,cutoff);
CREATE TABLE positions (
  branch TEXT PRIMARY KEY, project TEXT NOT NULL, cutoff INTEGER NOT NULL
) STRICT;
`;

function check(ok: unknown, message = "Video access unavailable"): asserts ok {
  if (!ok) throw Error(message);
}
const digest = (bytes: Buffer | string) => createHash("sha256").update(bytes).digest("hex");
const key = (...parts: unknown[]) => digest(JSON.stringify(["video-v1", ...parts]));
function valid(v: unknown) {
  return typeof v === "string" && v.trim() && v.isWellFormed() && v.length <= 512 && !/[\x00-\x1f]/.test(v);
}
function projectKey(p: MediaProject) {
  check(p.host === "codex" && valid(p.actor) && isAbsolute(p.project));
  return key("project", p.host, p.actor, resolve(p.project));
}
function track(s: VideoScope): Track {
  check([s.epoch, s.thread, s.window, s.turn].every(valid) && Number.isSafeInteger(s.cutoff) && s.cutoff >= 0);
  const project = projectKey(s), owner = key("owner", s.host, s.actor, s.thread);
  return { project, owner, branch: key("branch", project, s.epoch, owner, s.window) };
}
function filename(name: string) {
  check(typeof name === "string" && name.length <= 2048 && name.isWellFormed() && /\.mp4$/i.test(name));
  const file = name.replaceAll("\\", "/").replace(/^\.\//, "");
  check(file.split("/").every(p => p && p !== "." && p !== ".." && !/[:\x00-\x1f]/.test(p)));
  return file;
}
function versionId(branch: string, v: Omit<Indexed, "version">) {
  return "VID-" + key("version", branch, v.file, v.revision, v.cutoff, v.at, v.bytes, v.info, v.hash).slice(0,32);
}
function version(branch: string, row: Indexed): VideoVersion {
  check(row.version === versionId(branch, row), "Video index changed");
  const { hash, info, ...v } = row;
  return { ...v, info: JSON.parse(info) };
}
function samePin(a: ProjectRoot, b: ProjectRoot) {
  return a.path === b.path && a.dev === b.dev && a.ino === b.ino && a.born === b.born;
}
function contains(parent: string, child: string) {
  const path = relative(parent, child);
  return !isAbsolute(path) && path !== ".." && !path.startsWith(".." + sep);
}

export { videoAvailable } from "./enabled.ts";

export class VideoStore {
  readonly #db: ReturnType<typeof openVault>;
  readonly #limits: Limits;
  readonly #root: string;
  readonly #readOnly: boolean;

  // The panel uses readOnly. It may preview an authorized snapshot, but
  // cannot create a vault, capture a project file, change grants or migrate.
  constructor(root: string, options: Partial<Limits> & { readOnly?: boolean } = {}) {
    const { readOnly = false, ...limits } = options;
    this.#root = root;
    this.#readOnly = readOnly;
    this.#limits = { ...videoLimits, ...limits };
    for (const k of Object.keys(this.#limits) as (keyof Limits)[]) {
      const n = this.#limits[k];
      check(Number.isSafeInteger(n) && n > 0 && n <= videoLimits[k], "Invalid video limit");
    }
    this.#db = openVault(root, "video", tables, readOnly);
  }
  close() { this.#db.close(); }
  [Symbol.dispose]() { this.close(); }

  // Only the user control plane may grant. Pass the directory pin shown
  // during confirmation so a replacement during the prompt fails closed.
  grant(p: MediaProject, confirmed?: ProjectRoot): string {
    check(!this.#readOnly);
    const project = projectKey(p);
    check(!contains(p.project, homedir()) && !contains(p.project, this.#root) &&
      !contains(this.#root, p.project), "Choose a dedicated project directory");
    const pin = pinProject(p.project);
    check(!confirmed || samePin(confirmed, pin), "Project changed during confirmation");
    return transaction(this.#db, () => {
      checkProject(pin);
      const old = this.#policy(project);
      if (old?.active === 1 && samePin(pin, JSON.parse(old.pin))) return old.epoch;
      const epoch = "video-" + randomBytes(16).toString("hex");
      this.#db.prepare("INSERT OR REPLACE INTO policy(project,pin,epoch,active) VALUES(?,?,?,1)")
        .run(project, JSON.stringify(pin), epoch);
      return epoch;
    });
  }
  #policy(project: string) {
    return this.#db.prepare("SELECT pin,epoch,active FROM policy WHERE project=?").get(project) as
      { pin: string; epoch: string; active: number } | undefined;
  }
  #authorized(p: MediaProject & { epoch: string }): ProjectRoot {
    const row = this.#policy(projectKey(p));
    check(row?.active === 1 && row.epoch === p.epoch);
    const pin: ProjectRoot = JSON.parse(row.pin);
    check(isAbsolute(pin.path) && !relative(pin.path, p.project));
    checkProject(pin);
    return pin;
  }
  // Tool discovery only. Reading still requires a matching actor, project,
  // grant epoch and verified host history.
  hasActiveGrants(): boolean {
    for (const row of this.#db.prepare("SELECT pin FROM policy WHERE active=1").iterate()) {
      try {
        checkProject(JSON.parse(String(row.pin)));
        return true;
      } catch { /* A moved project must not hide another valid grant. */ }
    }
    return false;
  }
  access(p: MediaProject): string | null {
    const row = this.#policy(projectKey(p));
    if (row?.active !== 1) return null;
    try {
      this.#authorized({ ...p, epoch: row.epoch });
      return row.epoch;
    } catch { return null; }
  }
  status(p: MediaProject) {
    const project = projectKey(p);
    return transaction(this.#db, () => {
      const row = this.#db.prepare("SELECT (SELECT count(*) FROM versions WHERE project=?) AS versions," +
        "COALESCE(SUM(length(body)),0) AS bytes FROM blobs WHERE project=?").get(project, project)!;
      return { active: !!this.access(p), versions: Number(row.versions), bytes: Number(row.bytes) };
    }, true);
  }
  revoke(p: MediaProject | "all") {
    check(!this.#readOnly);
    if (p === "all") this.#db.exec("UPDATE policy SET active=0");
    else this.#db.prepare("UPDATE policy SET active=0 WHERE project=?").run(projectKey(p));
  }
  clear(p: MediaProject | "all") {
    this.revoke(p); // Keep revocation committed even if deletion fails.
    const targets = p === "all" ? [] : [projectKey(p)];
    transaction(this.#db, () => {
      for (const name of ["positions", "versions", "blobs", "policy"])
        this.#db.prepare("DELETE FROM " + name + (targets.length ? " WHERE project=?" : "")).run(...targets);
    });
  }

  list(s: MediaScope & { epoch?: string }): VideoVersion[] {
    return transaction(this.#db, () => {
      const epoch = s.epoch === undefined ? this.access(s) : s.epoch;
      if (epoch === null) return [];
      const scope = { ...s, epoch }, { branch } = track(scope);
      this.#authorized(scope);
      const rows = this.#db.prepare("SELECT " + columns + " FROM versions WHERE branch=? AND cutoff<=? ORDER BY seq DESC")
        .all(branch, scope.cutoff) as Indexed[];
      return rows.map(row => version(branch, row));
    }, true);
  }

  capture(s: VideoScope, file: string, recheck?: () => void): VideoVersion {
    return this.captureGroup(s, [file], recheck)[0];
  }
  captureGroup(s: VideoScope, files: string[], recheck?: () => void): VideoVersion[] {
    check(!this.#readOnly && Array.isArray(files) && files.length > 0 && files.length <= this.#limits.groupItems);
    const t = track(s), names = Array.from(files, filename);
    // Refuse stale history before opening a current file. A concurrent
    // publication at the same position must not let a slower reader put
    // superseded bytes back at the head of a timeline.
    const position = () => {
      const row = this.#db.prepare("SELECT cutoff,rowid FROM positions WHERE branch=?").get(t.branch);
      check(!row || Number(row.cutoff) <= s.cutoff, "Video capture out of order");
      return row?.rowid;
    };
    this.#authorized(s);
    const before = position();
    const fresh = new Map<string, Capture>();
    let bytes = 0;
    for (const name of new Set(names)) {
      const raw = readProjectMp4(this.#authorized(s), name);
      bytes += raw.length;
      check(bytes <= this.#limits.groupBytes, "Video group too large");
      fresh.set(name, { raw, info: JSON.stringify(probeVideo(raw)), hash: digest(raw) });
    }
    return transaction(this.#db, () => {
      this.#authorized(s);
      check(position() === before, "Concurrent video capture");
      const result = new Map<string, VideoVersion>();
      for (const [file, value] of fresh) result.set(file, this.#publish(t, file, value, s.cutoff));
      // An unchanged capture still advances the verified history position.
      this.#db.prepare("INSERT OR REPLACE INTO positions(branch,project,cutoff) VALUES(?,?,?)")
        .run(t.branch,t.project,s.cutoff);
      recheck?.();
      this.#authorized(s);
      return names.map(name => result.get(name)!);
    });
  }

  #publish({ project, owner, branch }: Track, file: string, { raw, hash, info }: Capture, cutoff: number) {
    const prior = this.#db.prepare("SELECT " + columns +
      " FROM versions WHERE branch=? AND file=? ORDER BY revision DESC LIMIT 1").get(branch,file) as Indexed | undefined;
    const previous = prior && version(branch, prior);
    const existing = this.#db.prepare("SELECT body FROM blobs WHERE branch=? AND hash=?").get(branch,hash);
    if (existing) {
      check(existing.body instanceof Uint8Array && raw.equals(existing.body), "Video integrity check failed");
      if (previous && prior?.hash === hash) return previous;
    } else {
      check(prior?.hash !== hash, "Video snapshot unavailable");
      const totals = this.#db.prepare("SELECT COALESCE(SUM(length(body)),0) AS total," +
        "COALESCE(SUM(CASE WHEN owner=? THEN length(body) ELSE 0 END),0) AS used FROM blobs").get(owner)!;
      check(Number(totals.total) + raw.length <= this.#limits.totalBytes &&
        Number(totals.used) + raw.length <= this.#limits.threadBytes, "Video snapshot quota reached");
      this.#db.prepare("INSERT INTO blobs(project,owner,branch,hash,body) VALUES(?,?,?,?,?)")
        .run(project,owner,branch,hash,raw);
    }
    // A -> B -> A is three versions but only two physical bodies.
    const facts = { file, revision: (prior?.revision ?? 0) + 1, cutoff, at: Date.now(), bytes: raw.length, info, hash };
    const id = versionId(branch, facts);
    this.#db.prepare("INSERT INTO versions(project,branch," + columns + ") VALUES(?,?,?,?,?,?,?,?,?,?)")
      .run(project,branch,id,file,facts.revision,cutoff,facts.at,raw.length,info,hash);
    return version(branch, { ...facts, version: id });
  }

  // A revision is always a snapshot. Missing or damaged bytes fail the
  // request even if a file with the same name still exists in the project.
  read(s: VideoScope, file: string, revision: number): { version: VideoVersion; data: Buffer } {
    check(Number.isSafeInteger(revision) && revision >= 1);
    const { branch } = track(s);
    return transaction(this.#db, () => {
      this.#authorized(s);
      const row = this.#db.prepare("SELECT " + columns +
        " FROM versions WHERE branch=? AND file=? AND revision=? AND cutoff<=?")
        .get(branch,filename(file),revision,s.cutoff) as Indexed | undefined;
      check(row, "Video version unavailable");
      const v = version(branch, row);
      const body = this.#db.prepare("SELECT body FROM blobs WHERE branch=? AND hash=?").get(branch,row.hash)?.body;
      check(body instanceof Uint8Array && body.byteLength === v.bytes, "Video snapshot unavailable");
      const data = Buffer.from(body.buffer,body.byteOffset,body.byteLength);
      check(digest(data) === row.hash, "Video integrity check failed");
      this.#authorized(s);
      return { version: v, data };
    }, true);
  }
}
