// Local audio custody. The host, never a tool argument, supplies the project,
// verified history boundary and call. Only the user control plane grants it.
// No session discovery, filesystem watches, networking or model access here.
import { createHash, randomBytes } from "node:crypto";
import { homedir } from "node:os";
import { isAbsolute, relative, resolve, sep } from "node:path";
import { openMedia, transaction } from "./database.ts";
import { pinProject, checkProject, readProjectWav, type ProjectRoot } from "./source.ts";
import { inspectWav, renderWav } from "./wav.ts";
import type { MediaProject, AudioScope, AudioCall, AudioChoice, AudioVersion, AudioView, AudioGroup } from "./types.ts";

const MiB = 1024 ** 2;
export const mediaLimits = Object.freeze({
  threadBytes: 256 * MiB, totalBytes: 1024 * MiB, receiptMs: 600_000,
  groupBytes: 128 * MiB, groupItems: 8,
});
type Limits = { [K in keyof typeof mediaLimits]: number };
type Row = Record<string, any>;
type Recording = AudioVersion & { hash: string };
type Source = { file: string; revision?: number; version?: string; start?: number; end?: number };
type Track = { project: string; owner: string; branch: string };
const digest = (bytes: Buffer | string) => createHash("sha256").update(bytes).digest("hex");
const key = (...parts: unknown[]) => digest(JSON.stringify(["media-v1", ...parts]));
const token = (prefix: string) => prefix + randomBytes(16).toString("hex");
const columns = "version,file,revision,rate,channels,frames,at,cutoff,bytes";

function requireState(ok: unknown, message = "Audio access unavailable"): asserts ok {
  if (!ok) throw Error(message);
}
function valid(s: unknown): s is string {
  return typeof s === "string" && !!s.trim() && s.isWellFormed() && s.length <= 512 && !/[\x00-\x1f]/.test(s);
}
function projectKey(p: MediaProject) {
  requireState(p.host === "codex" && valid(p.actor) && isAbsolute(p.project));
  return key("project", p.host, p.actor, resolve(p.project));
}
function track(s: AudioScope): Track {
  requireState([s.epoch, s.thread, s.window, s.turn].every(valid) &&
    Number.isSafeInteger(s.cutoff) && s.cutoff >= 0);
  const project = projectKey(s);
  const owner = key("owner", s.host, s.actor, s.thread);
  return { project, owner, branch: key("branch", project, s.epoch, owner, s.window) };
}
function proof(s: AudioCall, branch: string) {
  requireState([s.item, s.call, s.route, s.engine, s.model].every(valid));
  requireState(s.nested === undefined || valid(s.nested));
  return key("binding", branch, s.turn, s.cutoff, s.item, s.call, s.nested, s.route, s.engine, s.model);
}
// Bind each reference to the actual rows it identifies. A row swap between
// two otherwise valid versions or ordered groups must fail on read.
function versionId(branch: string, v: Omit<Recording,"version">) {
  return "AUD-" + key("version",branch,v.file,v.revision,v.cutoff,v.at,v.hash,v.bytes,
    v.rate,v.channels,v.frames).slice(0,32);
}
function ticket(binding: string, choices: string, views: string, expires: number) {
  // The serialized views contain an independent random occurrence per part.
  return "CAM-AUDIO-" + key("ticket",binding,choices,views,expires).slice(0,32);
}
function filename(s: unknown) {
  requireState(typeof s === "string" && s.length <= 2048 && s.isWellFormed() && /\.wav$/i.test(s));
  const path = s.replaceAll("\\", "/").replace(/^\.\//, "");
  requireState(path.split("/").every(p => p && p !== "." && p !== ".." && !/[:\x00-\x1f]/.test(p)));
  return path;
}
function choice(c: AudioChoice): Source {
  requireState(c && typeof c === "object" && !Array.isArray(c) &&
    Object.keys(c).every(k => ["file","revision","version","start","end"].includes(k)));
  const { start, end } = c;
  requireState([start,end].every(n => n === undefined || (Number.isFinite(n) && n >= 0)));
  if ("version" in c) {
    requireState(!("file" in c) && !("revision" in c) && typeof c.version === "string" && /^AUD-[a-f0-9]{32}$/.test(c.version));
    return { file: "", version: c.version, start, end };
  }
  const { revision } = c;
  requireState(revision === undefined || (Number.isSafeInteger(revision) && revision >= 1));
  return { file: filename(c.file), revision, start, end };
}
function samePin(a: ProjectRoot, b: ProjectRoot) {
  return a.path === b.path && a.dev === b.dev && a.ino === b.ino && a.born === b.born;
}
function contains(parent: string, child: string) {
  const path = relative(parent, child);
  return !isAbsolute(path) && path !== ".." && !path.startsWith(".." + sep);
}

export class MediaStore {
  readonly #db: ReturnType<typeof openMedia>;
  readonly #limits: Limits;
  readonly #root: string;

  constructor(root: string, limits: Partial<Limits> = {}) {
    this.#root = root;
    this.#limits = { ...mediaLimits, ...limits };
    for (const k of Object.keys(this.#limits) as (keyof Limits)[]) {
      const n = this.#limits[k];
      requireState(Number.isSafeInteger(n) && n > 0 && n <= mediaLimits[k], "Invalid media limit");
    }
    this.#db = openMedia(root);
  }
  close() { this.#db.close(); }
  [Symbol.dispose]() { this.close(); }

  // Only on explicit confirmation. Repeating a grant on the same physical
  // project is idempotent. Reauthorization after revocation starts clean.
  grant(p: MediaProject, confirmed?: ProjectRoot) {
    const project = projectKey(p);
    requireState(!contains(p.project, homedir()) && !contains(p.project, this.#root) &&
      !contains(this.#root, p.project), "Choose a dedicated project directory");
    const pin = pinProject(p.project);
    requireState(!confirmed || samePin(confirmed, pin), "Project changed during confirmation");
    return transaction(this.#db, () => {
      checkProject(pin);
      const old = this.#policy(project);
      if (old?.active && samePin(pin, JSON.parse(old.pin))) return String(old.epoch);
      const epoch = token("grant-");
      this.#db.prepare("INSERT OR REPLACE INTO policy(project,pin,epoch,active) VALUES(?,?,?,1)")
        .run(project, JSON.stringify(pin), epoch);
      return epoch;
    });
  }

  #policy(project: string) {
    return this.#db.prepare("SELECT epoch,pin,active FROM policy WHERE project=?").get(project) as Row | undefined;
  }
  #authorized(p: MediaProject, epoch?: string): ProjectRoot {
    const row = this.#policy(projectKey(p));
    requireState(row?.active === 1 && row.epoch === epoch);
    const pin: ProjectRoot = JSON.parse(row.pin);
    requireState(isAbsolute(pin.path) && !relative(pin.path, p.project));
    checkProject(pin);
    return pin;
  }

  access(p: MediaProject): string | null {
    const row = this.#policy(projectKey(p));
    if (!row?.active) return null;
    try { this.#authorized(p, row.epoch); return row.epoch; }
    catch { return null; }
  }
  status(p: MediaProject) {
    const project = projectKey(p);
    const totals = this.#db.prepare("SELECT COALESCE(SUM(length(body)),0) AS bytes FROM blobs WHERE project=?").get(project)!;
    const count = this.#db.prepare("SELECT count(*) AS versions FROM versions WHERE project=?").get(project)!;
    return { active: !!this.access(p), versions: Number(count.versions), bytes: Number(totals.bytes) };
  }
  revoke(p: MediaProject | "all") {
    if (p === "all") this.#db.exec("UPDATE policy SET active=0");
    else this.#db.prepare("UPDATE policy SET active=0 WHERE project=?").run(projectKey(p));
  }
  clear(p: MediaProject | "all") {
    const targets = p === "all" ? [] : [projectKey(p)];
    // Even if a disk-full error prevents clearing, stop issuing access first.
    this.revoke(p);
    transaction(this.#db, () => {
      for (const name of ["actions", "versions", "blobs", "policy"])
        this.#db.prepare("DELETE FROM " + name + (targets.length ? " WHERE project=?" : "")).run(...targets);
    });
  }

  list(s: AudioScope, file?: string): AudioVersion[] {
    const { branch } = track(s);
    return transaction(this.#db, () => {
      this.#authorized(s, s.epoch);
      const filter = file == null ? [] : [filename(file)];
      const rows = this.#db.prepare("SELECT " + columns + ",hash FROM versions WHERE branch=? AND cutoff<=?" +
        (filter.length ? " AND file=?" : "") + " ORDER BY seq DESC").all(branch, s.cutoff, ...filter);
      return rows.map(row => {
        requireState(row.version === versionId(branch,row as Recording),"Recording index changed");
        const {hash,...version} = row;
        return version as AudioVersion;
      });
    });
  }

  #recording(branch: string, c: Source, cutoff: number): Recording {
    const clause = c.version ? "version=?" : "file=? AND revision=?";
    const args = c.version ? [c.version] : [c.file,c.revision!];
    const found = this.#db.prepare("SELECT " + columns + ",hash FROM versions WHERE branch=? AND cutoff<=? AND " + clause)
      .get(branch, cutoff, ...args);
    requireState(found, "Recording version unavailable");
    requireState(found.version === versionId(branch,found as Recording),"Recording index changed");
    return found as Recording;
  }

  #bytes(branch: string, v: Recording) {
    const row = this.#db.prepare("SELECT body FROM blobs WHERE branch=? AND hash=?").get(branch, v.hash);
    requireState(row?.body instanceof Uint8Array && row.body.byteLength === v.bytes, "Recording unavailable");
    const raw = Buffer.from(row.body.buffer, row.body.byteOffset, row.body.byteLength);
    requireState(digest(raw) === v.hash, "Recording integrity check failed");
    return raw;
  }
  #capture(t: Track, file: string, raw: Buffer, cutoff: number): Recording {
    const { branch, project, owner } = t;
    const hash = digest(raw);
    const prior = this.#db.prepare("SELECT " + columns +
      ",hash FROM versions WHERE branch=? AND file=? ORDER BY revision DESC LIMIT 1").get(branch, file) as Recording | undefined;
    const exists = this.#db.prepare("SELECT 1 FROM blobs WHERE branch=? AND hash=?").get(branch,hash);
    if (exists) {
      // Never deduplicate against a corrupted or partially restored snapshot.
      const stored = this.#db.prepare("SELECT body FROM blobs WHERE branch=? AND hash=?").get(branch,hash)!;
      requireState(stored.body instanceof Uint8Array && raw.equals(stored.body), "Recording integrity check failed");
    } else {
      const totals = this.#db.prepare("SELECT COALESCE(SUM(length(body)),0) AS total, " +
        "COALESCE(SUM(CASE WHEN owner=? THEN length(body) ELSE 0 END),0) AS used FROM blobs").get(owner)!;
      requireState(Number(totals.total) + raw.length <= this.#limits.totalBytes &&
        Number(totals.used) + raw.length <= this.#limits.threadBytes, "Audio snapshot quota reached");
      this.#db.prepare("INSERT INTO blobs(project,owner,branch,hash,body) VALUES(?,?,?,?,?)")
        .run(project,owner,branch,hash,raw);
    }
    // A -> B -> A is three revisions, two blobs. Consecutive unchanged
    // listens create fresh occurrences but do not manufacture new revisions.
    if (prior) requireState(prior.version === versionId(branch,prior),"Recording index changed");
    if (prior?.hash === hash) return prior;
    const facts = { file, revision: (prior?.revision ?? 0) + 1,
      ...inspectWav(raw), bytes: raw.length, hash, cutoff, at: Date.now() };
    const v = { ...facts, version: versionId(branch,facts) };
    this.#db.prepare("INSERT INTO versions(project,branch," + columns + ",hash) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)")
      .run(project,branch,v.version,file,v.revision,v.rate,v.channels,v.frames,v.at,cutoff,v.bytes,hash);
    return v;
  }

  #existing(s: AudioCall, branch: string, binding: string, choices: string): AudioGroup | null {
    const rows = this.#db.prepare("SELECT proof,choices,receipt,expires,views FROM actions WHERE branch=? AND (item=? OR call=?)")
      .all(branch,s.item,s.call) as Row[];
    if (!rows.length) return null;
    const [row] = rows;
    requireState(rows.length === 1 && row.proof === binding && row.choices === choices &&
      row.expires > Date.now() && row.receipt === ticket(binding,choices,row.views,row.expires), "Audio action expired or changed");
    return {receipt: row.receipt, expires: row.expires, views: JSON.parse(row.views)};
  }

  prepare(s: AudioCall, selections: AudioChoice[], recheck?: () => void, beforeIssue?: (views: AudioView[]) => void): AudioGroup {
    const t = track(s), binding = proof(s,t.branch);
    requireState(Array.isArray(selections) && selections.length > 0 && selections.length <= this.#limits.groupItems);
    const picks = Array.from(selections, choice);
    const choices = key("choices", picks);
    const root = this.#authorized(s,s.epoch);
    const retry = this.#existing(s,t.branch,binding,choices);
    if (retry) {
      this.restore(s,retry.receipt);
      recheck?.();
      return retry;
    }
    // Read a requested current file once per group. Never open a live path
    // to look up a past revision, even if the original snapshot is missing.
    const fresh = new Map<string, Buffer>();
    let loaded = 0;
    for (const p of picks) {
      if (p.version || p.revision || fresh.has(p.file)) continue;
      this.#authorized(s,s.epoch);
      const bytes = readProjectWav(root,p.file);
      loaded += bytes.length;
      requireState(loaded <= this.#limits.groupBytes, "Audio group too large");
      fresh.set(p.file,bytes);
    }
    return transaction(this.#db, () => {
      this.#authorized(s,s.epoch);
      const raced = this.#existing(s,t.branch,binding,choices);
      if (raced) {
        recheck?.();
        return raced;
      }
      const newer = this.#db.prepare("SELECT 1 FROM actions WHERE branch=? AND cutoff>=? LIMIT 1").get(t.branch,s.cutoff);
      requireState(!newer, "Audio action out of order");
      const captured = new Map<string,Recording>();
      let size = 0;
      const views: AudioView[] = picks.map((p,part) => {
        let recording: Recording, raw: Buffer;
        if (p.version || p.revision) {
          // A number that didn't exist before this action cannot be used to
          // guess a revision about to be created by another part of the group.
          recording = this.#recording(t.branch,p,s.cutoff - 1);
          raw = this.#bytes(t.branch,recording);
        } else {
          raw = fresh.get(p.file)!;
          recording = captured.get(p.file) ?? this.#capture(t,p.file,raw,s.cutoff);
          captured.set(p.file,recording);
        }
        const {data,first,last,exact} = renderWav(raw,{start:p.start,end:p.end});
        size += data.length;
        requireState(size <= this.#limits.groupBytes, "Audio group too large");
        const {hash, ...version} = recording;
        return {...version,part,occurrence:token("occ-"),first,last,exact,digest:digest(data),
          renderedBytes:data.length,recovery:"snapshot"};
      });
      // The resolved sample ranges are now known. A duplicate decision
      // rolls back this transaction without storing a new action or ticket.
      beforeIssue?.(views);
      const expires = Date.now() + this.#limits.receiptMs;
      const receipt = ticket(binding,choices,JSON.stringify(views),expires);
      // Expiry invalidates the ticket, not the versions or their order.
      this.#db.prepare("UPDATE actions SET receipt=NULL WHERE receipt IS NOT NULL AND expires<=?").run(Date.now());
      this.#db.prepare("INSERT INTO actions(project,branch,item,call,proof,choices,cutoff,views,receipt,expires) " +
        "VALUES(?,?,?,?,?,?,?,?,?,?)").run(t.project,t.branch,s.item,s.call,binding,choices,s.cutoff,JSON.stringify(views),receipt,expires);
      recheck?.();
      this.#authorized(s,s.epoch);
      return { receipt,expires,views };
    });
  }

  // Resolve only after the adapter has verified the original *and* outgoing
  // tool position. Return nothing unless every member of the group checks out.
  restore(s: AudioCall, receipt: string): {view: AudioView; data: Buffer}[] {
    requireState(typeof receipt === "string" && /^CAM-AUDIO-[a-f0-9]{32}$/.test(receipt));
    const {branch} = track(s);
    return transaction(this.#db, () => {
      this.#authorized(s,s.epoch);
      const binding = proof(s,branch);
      const row = this.#db.prepare("SELECT choices,views,expires FROM actions WHERE branch=? AND proof=? AND receipt=?")
        .get(branch,binding,receipt) as Row | undefined;
      requireState(row && row.expires > Date.now() && ticket(binding,row.choices,row.views,row.expires) === receipt,
        "Audio result unavailable");
      const views: AudioView[] = JSON.parse(row.views);
      requireState(Array.isArray(views) && views.length && views.length <= this.#limits.groupItems);
      let size = 0;
      const result = views.map((view,part) => {
        requireState(view.part === part && /^AUD-[a-f0-9]{32}$/.test(view.version));
        const v = this.#recording(branch, {file:"",version:view.version}, s.cutoff);
        const raw = this.#bytes(branch,v);
        const clip = renderWav(raw,{start:view.first/v.rate,end:view.last/v.rate});
        requireState(clip.first === view.first && clip.last === view.last && clip.exact === view.exact &&
          clip.frames === view.frames && clip.channels === view.channels && clip.rate === view.rate &&
          v.revision === view.revision && v.file === view.file && v.cutoff === view.cutoff &&
          (view.renderedBytes === undefined || clip.data.length === view.renderedBytes) &&
          digest(clip.data) === view.digest, "Audio view changed");
        size += clip.data.length;
        requireState(size <= this.#limits.groupBytes, "Audio group too large");
        return {view, data:clip.data};
      });
      this.#authorized(s,s.epoch);
      requireState(row.expires > Date.now(), "Audio result expired");
      return result;
    });
  }
}
