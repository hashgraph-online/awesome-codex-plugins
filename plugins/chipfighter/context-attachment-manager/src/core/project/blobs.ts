// Private content-addressed storage. No model-facing operation takes an
// absolute source path. Ownership, grants and references live in the store.
import { createHash, randomUUID } from "node:crypto";
import { execFileSync } from "node:child_process";
import { closeSync, constants, fstatSync, fsyncSync, linkSync, lstatSync, mkdirSync, openSync,
  readSync, readdirSync, realpathSync, renameSync, unlinkSync, type BigIntStats } from "node:fs";
import { open, type FileHandle } from "node:fs/promises";
import { basename, dirname, extname, isAbsolute, join, parse, relative, resolve, sep } from "node:path";
import { checkProject, MAX_BLOB_BYTES, pinProject, snapshotSource, validateProjectName,
  type ProjectRoot } from "../media/source.ts";
import { inspectBlob, logValidator } from "./blobs-format.ts";

export { MAX_BLOB_BYTES };
export type Staged = Readonly<{ hash: string; bytes: number; mime: string; commit(): void; discard(): void }>;

const hex = /^[0-9a-f]{64}$/;
const block = 256 * 1024;
const verifyBlock = 1024 * 1024;
const readFlags = constants.O_RDONLY | constants.O_NOFOLLOW | constants.O_NONBLOCK;
const windows = process.platform === "win32";
const formats = new Map([
  [".png", "image/png"], [".jpeg", "image/jpeg"], [".jpg", "image/jpeg"],
  [".webp", "image/webp"], [".gif", "image/gif"], [".pdf", "application/pdf"],
  [".wav", "audio/wav"], [".mp3", "audio/mpeg"], [".mp4", "video/mp4"],
  [".log", "text/plain"], [".txt", "text/plain"],
]);

function check(ok: unknown): asserts ok {
  if (!ok) throw Error("Project file unavailable or changed");
}

function absolute(path: string) {
  check(typeof path === "string" && path.isWellFormed() && path.length <= 4096 &&
    isAbsolute(path) && !/^[\\/]{2}/.test(path) && (!windows || /^[a-z]:[\\/]/i.test(path)));
  const value = windows ? path.replaceAll("/", "\\") : path;
  check(value.length > parse(value).root.length);
  const normal = value.endsWith(sep) ? value.slice(0, -1) : value;
  check(resolve(normal) === normal);
  if (windows) normal.slice(3).split(sep).forEach(validateProjectName);
  return normal;
}

function identity(info: BigIntStats) {
  check(info.ino && info.birthtimeNs);
  return [info.dev, info.ino, info.birthtimeNs].join(":");
}

function owner(info: BigIntStats, forbidden: number) {
  if (process.getuid) check(info.uid === BigInt(process.getuid()) && !(info.mode & BigInt(forbidden)));
}

function directory(path: string, forbidden?: number) {
  const info = lstatSync(path, { bigint: true });
  check(info.isDirectory() && !relative(path, realpathSync.native(path)));
  if (forbidden !== undefined) owner(info, forbidden);
  return identity(info);
}

function parentPin(path: string): ProjectRoot {
  const [dev, ino, born] = directory(path).split(":");
  return Object.freeze({ path, dev, ino, born });
}

export function pinRoot(path: string): ProjectRoot {
  const root = absolute(path);
  return process.platform === "darwin" ? parentPin(root) : pinProject(root);
}

export function checkRoot(root: ProjectRoot): void {
  if (process.platform !== "darwin") return checkProject(root);
  check(absolute(root.path) === root.path && directory(root.path) === [root.dev, root.ino, root.born].join(":"));
}

export function pinInbox(root: ProjectRoot): ProjectRoot {
  checkRoot(root);
  const inbox = pinProject(join(root.path, "CAM-Inbox"));
  check(inbox.dev === root.dev);
  checkRoot(root);
  return inbox;
}

function ensureDirectory(path: string, create: boolean, mask: number) {
  if (create && !lstatSync(path, { throwIfNoEntry: false })) {
    try { mkdirSync(path, { mode: 0o700 }); }
    catch (error) { if ((error as NodeJS.ErrnoException).code !== "EEXIST") throw error; }
  }
  directory(path, mask);
}

export function vaultDir(dataRoot: string, key: string, create: boolean): string {
  check(typeof key === "string" && hex.test(key));
  let path = absolute(dataRoot);
  if (create) {
    let base = dirname(path);
    const missing: string[] = [];
    while (!lstatSync(base, { throwIfNoEntry: false })) {
      missing.push(base);
      base = dirname(base);
    }
    directory(base);
    for (const ancestor of missing.reverse()) ensureDirectory(ancestor, true, 0o022);
  }
  ensureDirectory(path, create, 0o022);
  for (const part of ["state", "projects", "v1", key]) {
    path = join(path, part);
    ensureDirectory(path, create, part === "state" ? 0o022 : 0o077);
  }
  return path;
}

export function blobPath(dir: string, hash: string): string {
  check(typeof hash === "string" && hex.test(hash));
  return join(dir, hash);
}

export function blobHashes(dir: string): string[] {
  directory(dir, 0o077);
  return readdirSync(dir, { withFileTypes: true }).filter(entry =>
    entry.isFile() && hex.test(entry.name)).map(entry => entry.name);
}

const stagingName = /^\.tmp-([1-9]\d{0,9})-[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;
const stagingGraceMs = 10 * 60_000;

function exited(pid: number) {
  if (pid === process.pid || pid > 0x7fffffff) return false;
  try { process.kill(pid, 0); return false; }
  catch (error) { return (error as NodeJS.ErrnoException).code === "ESRCH"; }
}

// Explicit collection in the private vault only. Time alone is insufficient:
// a slow upload or a completed stage waiting for a transaction can be idle
// indefinitely. Keep uncertain owners, including reused or inaccessible PIDs.
export function cleanupStaging(dir: string): void {
  const dataRoot = resolve(dir, "../../../..");
  check(vaultDir(dataRoot, basename(dir), false) === dir);
  const parent = directory(dir, 0o077), cutoff = BigInt(Date.now() - stagingGraceMs) * 1_000_000n;
  function candidate(path: string) {
    const s = lstatSync(path, { bigint: true });
    if (!s.isFile() || s.nlink !== 1n || s.birthtimeNs > cutoff || s.mtimeNs > cutoff || s.ctimeNs > cutoff) return;
    owner(s, 0o077);
    return [identity(s), s.size, s.ctimeNs, s.mtimeNs].join(":");
  }
  for (const name of readdirSync(dir)) {
    const match = stagingName.exec(name);
    if (!match) continue;
    try {
      const path = join(dir, name), stamp = candidate(path);
      if (stamp && exited(Number(match[1])) && directory(dir, 0o077) === parent && candidate(path) === stamp)
        unlinkSync(path);
    } catch { /* Busy, changed or inaccessible. Leave it for a later collection. */ }
  }
}

function revision(info: BigIntStats, bytes: number) {
  check(Number.isSafeInteger(bytes) && bytes > 0 && bytes <= MAX_BLOB_BYTES &&
    info.isFile() && info.nlink === 1n && info.size === BigInt(bytes));
  owner(info, 0o077);
  return [identity(info), bytes, info.ctimeNs, info.mtimeNs].join(":");
}

async function write(file: FileHandle, chunk: Uint8Array) {
  for (let offset = 0; offset < chunk.length;) {
    const { bytesWritten } = await file.write(chunk, offset, chunk.length - offset);
    check(bytesWritten > 0);
    offset += bytesWritten;
  }
}

async function verifyContents(file: FileHandle, hash: string, bytes: number, output?: FileHandle) {
  const buffer = Buffer.allocUnsafe(Math.min(bytes, verifyBlock)), sha = createHash("sha256");
  for (let pos = 0; pos < bytes;) {
    const { bytesRead } = await file.read(buffer, 0, Math.min(bytes - pos, buffer.length), pos);
    check(bytesRead > 0);
    const chunk = buffer.subarray(0, bytesRead);
    sha.update(chunk);
    if (output) await write(output, chunk);
    pos += bytesRead;
  }
  check(sha.digest("hex") === hash);
}

// Share only an in-progress SHA pass for the same private file revision.
// Every reader owns a descriptor and independently checks the descriptor,
// path and parent before and after the pass. No completed digest is cached.
const verifying = new Map<string, Promise<void>>();

// Positional reads leave the returned descriptor at offset zero. Export
// copies through the same digest pass, before publishing the destination.
async function verify(dir: string, hash: string, bytes: number, output?: FileHandle) {
  const path = blobPath(dir, hash), parent = directory(dir, 0o077);
  const stamp = revision(lstatSync(path, { bigint: true }), bytes);
  const file = await open(path, readFlags);
  try {
    const valid = () => {
      check(directory(dir, 0o077) === parent && revision(fstatSync(file.fd, { bigint: true }), bytes) === stamp &&
        revision(lstatSync(path, { bigint: true }), bytes) === stamp);
    };
    valid();
    if (output) await verifyContents(file, hash, bytes, output);
    else {
      const key = JSON.stringify([path, parent, stamp]);
      let pass = verifying.get(key);
      if (!pass) {
        pass = verifyContents(file, hash, bytes).finally(() => { verifying.delete(key); });
        verifying.set(key, pass);
      }
      await pass;
    }
    valid();
    return { file, stamp };
  } catch (error) { await file.close(); throw error; }
}

export async function verifiedBlobHandle(dir: string, hash: string, bytes: number): Promise<FileHandle> {
  return (await verify(dir, hash, bytes)).file;
}

export async function openBlob(dir: string, hash: string, bytes: number): Promise<string> {
  const { file, stamp } = await verify(dir, hash, bytes);
  await file.close();
  const path = blobPath(dir, hash);
  check(revision(lstatSync(path, { bigint: true }), bytes) === stamp);
  return path;
}

// Normally an existing object was already hashed outside the SQLite write
// transaction. A simultaneous first publish can win between stage and commit.
function verifyWinner(path: string, hash: string, bytes: number, stamp: string) {
  const fd = openSync(path, readFlags);
  try {
    check(revision(fstatSync(fd, { bigint: true }), bytes) === stamp);
    const buffer = Buffer.allocUnsafe(Math.min(bytes, verifyBlock)), sha = createHash("sha256");
    for (let pos = 0; pos < bytes;) {
      const n = readSync(fd, buffer, 0, Math.min(bytes - pos, buffer.length), pos);
      check(n > 0);
      sha.update(buffer.subarray(0, n));
      pos += n;
    }
    check(sha.digest("hex") === hash && revision(fstatSync(fd, { bigint: true }), bytes) === stamp &&
      revision(lstatSync(path, { bigint: true }), bytes) === stamp);
  } finally { closeSync(fd); }
}

function syncDirectory(dir: string) {
  if (windows) return;
  const fd = openSync(dir, readFlags | constants.O_DIRECTORY);
  try { fsyncSync(fd); }
  finally { closeSync(fd); }
}

// A restricted Windows process may be allowed to rename a file but not
// create a hard link. Unlike Node's rename, File.Move never replaces a name.
function moveExclusive(source: string, target: string) {
  const { SystemRoot } = process.env;
  check(windows && SystemRoot && /^[a-z]:[\\/]/i.test(SystemRoot));
  const cwd = join(SystemRoot, "System32");
  const shell = join(cwd, "WindowsPowerShell", "v1.0", "powershell.exe");
  check(lstatSync(shell).isFile() && !relative(shell, realpathSync.native(shell)));
  const command = "$ErrorActionPreference='Stop'; [IO.File]::Move($env:CAM_TMP, $env:CAM_TARGET)";
  execFileSync(shell, ["-NoLogo", "-NoProfile", "-NonInteractive", "-Command", command], {
    env: { SystemRoot, CAM_TMP: source, CAM_TARGET: target }, cwd, windowsHide: true, timeout: 15000, stdio: "ignore",
  });
}

async function temporary(dir: string, mask?: number) {
  const parent = directory(dir, mask);
  const prefix = mask === undefined ? ".tmp-" : ".tmp-" + process.pid + "-";
  const path = join(dir, prefix + randomUUID());
  const file = await open(path, "wx+", 0o600);
  const id = identity(fstatSync(file.fd, { bigint: true }));
  let removed = false;
  function current() {
    check(!removed && directory(dir, mask) === parent);
    const info = lstatSync(path, { bigint: true });
    check(info.isFile() && identity(info) === id);
    return info;
  }
  function discard() {
    if (removed) return;
    current();
    unlinkSync(path);
    removed = true;
  }
  function publish(destination: string, bytes: number, stamp: string, internal = false) {
    check(revision(current(), bytes) === stamp && dirname(destination) === dir);
    if (internal) {
      // Private directory under BEGIN IMMEDIATE. Concurrent CAM writers
      // cannot add or collect a name between the existence check and rename.
      check(!lstatSync(destination, { throwIfNoEntry: false }));
      renameSync(path, destination);
      removed = true;
    } else {
      try { linkSync(path, destination); }
      catch (error) {
        if (!windows || !["EPERM", "ENOTSUP"].includes((error as NodeJS.ErrnoException).code ?? "")) throw error;
        check(revision(current(), bytes) === stamp);
        moveExclusive(path, destination);
        removed = true;
      }
      discard();
    }
    syncDirectory(dir);
  }
  return { file, current, discard, publish };
}

export async function stageStream(dir: string, name: string, source: AsyncIterable<Uint8Array>): Promise<Staged> {
  check(typeof name === "string" && name.isWellFormed());
  validateProjectName(name);
  const mime = formats.get(extname(name).toLowerCase());
  check(mime);
  const sha = createHash("sha256"), tmp = await temporary(dir, 0o077);
  const validateLog = mime === "text/plain" ? logValidator() : null;
  let bytes = 0, committed = false, known: string | undefined;
  try {
    try {
      for await (const chunk of source) {
        check(chunk instanceof Uint8Array && bytes + chunk.byteLength <= MAX_BLOB_BYTES);
        for (let pos = 0; pos < chunk.length; pos += block) {
          const part = Buffer.from(chunk.subarray(pos, pos + block));
          validateLog?.(part);
          sha.update(part);
          await write(tmp.file, part);
        }
        bytes += chunk.length;
      }
      check(bytes > 0);
      validateLog?.();
      await tmp.file.sync();
      if (!validateLog) inspectBlob(tmp.file.fd, bytes, mime);
    } finally { await tmp.file.close(); }
    const stamp = revision(tmp.current(), bytes), hash = sha.digest("hex"), path = blobPath(dir, hash);
    if (lstatSync(path, { throwIfNoEntry: false })) {
      const result = await verify(dir, hash, bytes);
      known = result.stamp;
      await result.file.close();
    }
    function commit() {
      if (committed) return;
      check(revision(tmp.current(), bytes) === stamp);
      const found = lstatSync(path, { bigint: true, throwIfNoEntry: false });
      if (found) {
        const current = revision(found, bytes);
        if (current !== known) verifyWinner(path, hash, bytes, current);
        tmp.discard();
      } else tmp.publish(path, bytes, stamp, true);
      committed = true;
    }
    return Object.freeze({ hash, bytes, mime, commit, discard: tmp.discard });
  } catch (error) { tmp.discard(); throw error; }
}

function external(dir: string, file: string) {
  const path = absolute(file);
  const projects = dirname(dirname(dir)), rel = relative(projects, path);
  check(isAbsolute(rel) || rel.startsWith(".." + sep));
  return path;
}

/** Trusted local selection only. */
export async function stageFile(dir: string, path: string): Promise<Staged> {
  const actual = external(dir, path), root = parentPin(dirname(actual)), name = basename(actual);
  return stageStream(dir, name, snapshotSource(root, name));
}

export async function stageInbox(dir: string, project: ProjectRoot, inbox: ProjectRoot, file: string): Promise<Staged> {
  check(inbox && inbox.path === join(project.path, "CAM-Inbox"));
  return stageStream(dir, file, snapshotSource(project, file, inbox));
}

export async function exportBlob(dir: string, hash: string, bytes: number, destination: string): Promise<void> {
  const path = external(dir, destination);
  check(!lstatSync(path, { throwIfNoEntry: false }));
  const tmp = await temporary(dirname(path));
  try {
    try {
      const { file } = await verify(dir, hash, bytes, tmp.file);
      await file.close();
      await tmp.file.sync();
    } finally { await tmp.file.close(); }
    tmp.publish(path, bytes, revision(tmp.current(), bytes));
  } finally { tmp.discard(); }
}
