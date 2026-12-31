// A pin identifies the directory already chosen by the user. It conveys no
// authority by itself. Only the trusted grant store may supply one to a read.
import { spawn } from "node:child_process";
import { createHash } from "node:crypto";
import { open } from "node:fs/promises";
import { closeSync, constants, fstatSync, lstatSync, openSync, readFileSync, readlinkSync,
  readSync, realpathSync, statfsSync, type BigIntStats } from "node:fs";
import { join, parse, sep } from "node:path";
import { MessageChannel, receiveMessageOnPort, Worker, type MessagePort } from "node:worker_threads";
import { inspectWav } from "./wav.ts";
import { windowsReader } from "./windows-reader.ts";

export type ProjectRoot = Readonly<{ path: string; dev: string; ino: string; born: string }>;
const windows = process.platform === "win32";
const MAX = 64 * 1024 * 1024;
const SMALL_SNAPSHOT_MAX = 4 * 1024 * 1024;

function check(ok: unknown): asserts ok {
  if (!ok) throw Error("Project WAV unavailable or changed");
}

export function validateProjectName(part: string) {
  check(part && part.length <= 255 && !/[\\/:*?"<>|\x00-\x1f]|[. ]$/.test(part) &&
    !/^(con|conin\$|conout\$|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³]) *(?:\.|$)/i.test(part));
}

function rootPath(work: string) {
  check(typeof work === "string" && work.isWellFormed() && work.length <= 4096);
  if (windows) check(/^[A-Za-z]:[\\/]/.test(work));
  else check(process.platform === "linux" && work.startsWith("/"));
  const path = windows ? work.replaceAll("/", "\\").replace(/\\$/, "") : work.replace(/\/$/, "");
  path.slice(windows ? 3 : 1).split(sep).forEach(validateProjectName);
  return path;
}

function id(s: BigIntStats) {
  check(s.ino && s.birthtimeNs);
  return [s.dev, s.ino, s.birthtimeNs].join(":");
}

function expected(root: ProjectRoot) {
  check(rootPath(root.path) === root.path);
  const fields = [root.dev, root.ino, root.born];
  check(fields.every(v => typeof v === "string" && /^\d{1,20}$/.test(v)));
  return fields.join(":");
}

// Keep script text fixed. Pass names as data, use only system PowerShell,
// and never substitute a path-only read if system policy blocks Add-Type.
function windowsShell() {
  const { SystemRoot, TMP, TEMP } = process.env;
  check(SystemRoot && /^[A-Za-z]:[\\/]/.test(SystemRoot));
  const cwd = join(SystemRoot, "System32");
  // PowerShell 7 compiles in process. Windows PowerShell's compiler can
  // exceed the entire read deadline on each invocation. Only use the
  // standard machine installation, including in workers with a minimal env.
  const pwsh = join(parse(SystemRoot).root, "Program Files", "PowerShell", "7", "pwsh.exe");
  const installed = lstatSync(pwsh, { throwIfNoEntry: false });
  if (installed) check(installed.isFile() && realpathSync.native(pwsh).toLowerCase() === pwsh.toLowerCase());
  const shell = installed ? pwsh : join(cwd, "WindowsPowerShell", "v1.0", "powershell.exe");
  return { shell, cwd, env: { SystemRoot, TMP, TEMP, CAM_READER: windowsReader } };
}

function windowsCommand(path: string, pin?: string, file?: string, inbox?: string, revision?: string) {
  const { shell, cwd, env: base } = windowsShell();
  const command = "$ErrorActionPreference='Stop'\nAdd-Type -TypeDefinition $env:CAM_READER\n" +
    (revision ? "[ProjectWav]::Capture($env:CAM_ROOT, $env:CAM_PIN, $env:CAM_WAV, $env:CAM_INBOX, $env:CAM_REVISION)"
      : "[ProjectWav]::Run($env:CAM_ROOT, $env:CAM_PIN, $env:CAM_WAV)");
  const args = ["-NoLogo", "-NoProfile", "-NonInteractive", "-Command", command];
  const env = { ...base, CAM_ROOT: path, CAM_PIN: pin, CAM_WAV: file, CAM_INBOX: inbox, CAM_REVISION: revision };
  return { shell, args, cwd, env };
}

const workerUrl = new URL("./windows-worker.ts", import.meta.url);
let readerWorker: { worker: Worker; port: MessagePort; key: string; warm: boolean } | null = null;
const readerSignal = new Int32Array(new SharedArrayBuffer(4));
let exitHookInstalled = false;

function stopReaderWorker(waitForChild = false) {
  if (!readerWorker) return;
  const old = readerWorker;
  readerWorker = null;
  if (waitForChild) {
    try {
      Atomics.store(readerSignal, 0, 0);
      old.port.postMessage({ stop: true, signal: readerSignal });
      Atomics.wait(readerSignal, 0, 0, 2_000);
    } catch {}
  }
  try { old.port.close(); } catch {}
  void old.worker.terminate();
}

function getReaderWorker() {
  const cfg = windowsShell();
  const key = `${cfg.shell}\0${cfg.cwd}\0${cfg.env.TMP ?? ""}\0${cfg.env.TEMP ?? ""}`;
  if (readerWorker && readerWorker.key === key) return readerWorker;
  stopReaderWorker(true);
  if (!exitHookInstalled) {
    exitHookInstalled = true;
    process.once("beforeExit", () => stopReaderWorker(true));
  }
  const { port1, port2 } = new MessageChannel();
  port1.unref();
  const worker = new Worker(workerUrl, {
    execArgv: [],
    workerData: { ...cfg, maxBytes: MAX, port: port2 },
    transferList: [port2],
  });
  worker.unref();
  worker.once("exit", () => { if (readerWorker?.worker === worker) readerWorker = null; });
  readerWorker = { worker, port: port1, key, warm: false };
  return readerWorker;
}

const encodeField = (value?: string) => value ? Buffer.from(value, "utf8").toString("base64") : "-";

function windowsSource(path: string, pin?: string, file?: string, inbox?: string, revision?: string): Buffer {
  const entry = getReaderWorker();
  const { port } = entry;
  const line = [path, pin, file, inbox, revision].map(encodeField).join(" ") + "\n";
  // Drain any stale message before issuing a new synchronous request.
  while (receiveMessageOnPort(port)) {}
  Atomics.store(readerSignal, 0, 0);
  port.postMessage({ line, signal: readerSignal });
  // Allow extra time for the one-time PowerShell + Add-Type startup under CPU load.
  const waited = Atomics.wait(readerSignal, 0, 0, entry.warm ? 15_000 : 30_000);
  if (waited === "timed-out") {
    stopReaderWorker();
    throw Error("Project WAV unavailable or changed");
  }
  const msg = receiveMessageOnPort(port) as { message?: { ok: boolean; data?: ArrayBuffer } } | undefined;
  entry.warm = true;
  check(msg?.message?.ok && msg.message.data);
  return Buffer.from(msg.message.data);
}

export function pinProject(work: string): ProjectRoot {
  try {
    const path = rootPath(work);
    const key = windows ? windowsSource(path).toString("ascii") : linuxDirectory(path, fd => id(fstatSync(fd, { bigint: true })));
    const [dev, ino, born] = key.split(":");
    const pin = Object.freeze({ path, dev, ino, born });
    checkProject(pin);
    return pin;
  } catch { throw Error("Project directory unavailable or changed"); }
}

// Lightweight invalidation for a stored grant. Every source open also checks
// the pin against the actual directory handle before looking up the file.
export function checkProject(root: ProjectRoot): void {
  try {
    const key = expected(root);
    if (!windows) return linuxDirectory(root.path, fd => check(id(fstatSync(fd, { bigint: true })) === key));
    let path = parse(root.path).root, actual: string | undefined;
    for (const part of root.path.slice(path.length).split(sep)) {
      path = join(path, part);
      const s = lstatSync(path, { bigint: true });
      check(s.isDirectory() && String(s.dev) === root.dev);
      actual = id(s);
    }
    check(actual === key && realpathSync.native(path).toLowerCase() === root.path.toLowerCase());
  } catch { throw Error("Project directory unavailable or changed"); }
}

export function readProjectWav(root: ProjectRoot, relative: string): Buffer {
  return readProjectFile(root, relative, "WAV");
}

// Capture probes the container and tracks before any bytes become a version.
export function readProjectMp4(root: ProjectRoot, relative: string): Buffer {
  return readProjectFile(root, relative, "MP4");
}

function readProjectFile(root: ProjectRoot, relative: string, kind: "WAV" | "MP4"): Buffer {
  try {
    const key = expected(root);
    check(typeof relative === "string" && relative.isWellFormed() && relative.length <= 4096 &&
      (kind === "WAV" ? /\.wav$/i : /\.mp4$/i).test(relative));
    const parts = relative.replace(/^\.[\\/]/, "").split(/[\\/]/);
    parts.forEach(validateProjectName);
    const data = windows ? windowsSource(root.path, key, parts.join(sep)) : linuxSource(root.path, key, parts);
    if (kind === "WAV") inspectWav(data);
    else check(data.length >= 16 && data.readUInt32BE(4) === 0x66747970); // ftyp
    checkProject(root);
    return data;
  } catch { throw Error("Project " + kind + " unavailable or changed"); }
}

// Linux needs procfs and a known local filesystem. Hold directory descriptors
// throughout the operation, reject symlinks and mount changes below the pin.
const localTypes = new Set([0xef53, 0x01021994, 0x58465342, 0x794c7630, 0x9123683e]); // ext, tmpfs, XFS, overlay, Btrfs
const flags = constants.O_RDONLY | constants.O_NOFOLLOW | constants.O_NONBLOCK;
const proc = (fd: number) => "/proc/self/fd/" + fd;

function mount(fd: number) {
  const value = /^mnt_id:\s*(\d+)$/m.exec(readFileSync("/proc/self/fdinfo/" + fd, "utf8"));
  check(value);
  return value[1];
}

function linuxDirectory<T>(path: string, run: (fd: number) => T, parent?: number, device?: string): T {
  const held: number[] = [];
  let current = parent === undefined ? "" : readlinkSync(proc(parent));
  try {
    for (const part of path.split("/").slice(parent === undefined ? 1 : 0)) {
      const fd: number = openSync((parent === undefined ? "" : proc(parent)) + "/" + part, flags | constants.O_DIRECTORY);
      held.push(fd);
      current += "/" + part;
      check(readlinkSync(proc(fd)) === current && localTypes.has(statfsSync(proc(fd)).type));
      if (device) check(mount(fd) === device);
      parent = fd;
    }
    check(parent !== undefined);
    return run(parent);
  } finally {
    for (const fd of held.reverse()) closeSync(fd);
  }
}

function linuxSource(path: string, key: string, parts: string[]) {
  const name = parts.pop()!;
  const target = join(path, ...parts, name);
  return linuxDirectory(path, root => {
    check(id(fstatSync(root, { bigint: true })) === key);
    const device = mount(root);
    const read = (parent: number) => linuxRead(proc(parent) + "/" + name, target, device);
    return parts.length ? linuxDirectory(parts.join("/"), read, root, device) : read(root);
  });
}

function version(s: BigIntStats, limit = MAX) {
  check(s.isFile() && s.nlink === 1n && s.size > 0n && s.size <= BigInt(limit));
  return [id(s), s.size, s.mtimeNs, s.ctimeNs].join(":");
}

function linuxRead(file: string, target: string, device: string): Buffer {
  const before = lstatSync(file, { bigint: true });
  const ref = version(before);
  const fd = openSync(file, flags);
  try {
    function verify() {
      check(readlinkSync(proc(fd)) === target && mount(fd) === device &&
        version(fstatSync(fd, { bigint: true })) === ref && version(lstatSync(file, { bigint: true })) === ref);
    }
    verify();
    const bytes = Buffer.alloc(Number(before.size));
    const chunk = Buffer.alloc(Math.min(bytes.length, 65536));
    // Node has no mandatory writer exclusion on Linux. Reject observable
    // changes, including differing bytes across two complete passes.
    for (const compare of [false, true]) {
      for (let pos = 0; pos < bytes.length;) {
        const count = readSync(fd, chunk, 0, Math.min(chunk.length, bytes.length - pos), pos);
        check(count > 0);
        if (compare) check(chunk.subarray(0, count).equals(bytes.subarray(pos, pos + count)));
        else chunk.copy(bytes, pos, 0, count);
        pos += count;
      }
      verify();
    }
    return bytes;
  } finally { closeSync(fd); }
}

export const MAX_BLOB_BYTES = 2 * 1024 ** 3;

// A named project snapshot is provisional until this iterator completes.
// The caller supplies either an explicitly chosen parent or BOTH stored
// directory pins. A replacement while the native reader starts also fails.
export function snapshotSource(root: ProjectRoot, name: string, inbox?: ProjectRoot) {
  const verify = () => {
    check(typeof name === "string" && name.isWellFormed());
    validateProjectName(name);
    if (process.platform === "darwin") {
      check(!inbox && realpathSync.native(root.path) === root.path &&
        id(lstatSync(root.path, { bigint: true })) === [root.dev, root.ino, root.born].join(":"));
    } else {
      checkProject(root);
      if (inbox) {
        check(inbox.path === join(root.path, "CAM-Inbox") && inbox.dev === root.dev);
        checkProject(inbox);
      }
    }
    return lstatSync(join(inbox?.path ?? root.path, name), { bigint: true });
  };
  // Pin the revision before yielding to the event loop, even while the
  // caller is still opening its private temporary file.
  try {
    const before = verify();
    check(String(before.dev) === root.dev);
    return streamSnapshot(root, name, inbox, before, version(before, MAX_BLOB_BYTES), verify);
  } catch { throw Error("Project source unavailable or changed"); }
}

async function* streamSnapshot(root: ProjectRoot, name: string, inbox: ProjectRoot | undefined,
    before: BigIntStats, stamp: string, verify: () => BigIntStats) {
  try {
    check(version(verify(), MAX_BLOB_BYTES) === stamp);
    if (windows) {
      const revision = [id(before), before.size, before.mtimeNs].join(":");
      if (before.size <= BigInt(SMALL_SNAPSHOT_MAX)) {
        const data = windowsSource(root.path, expected(root), name, inbox && expected(inbox), revision);
        check(data.length === Number(before.size));
        yield data;
      } else {
        const { shell, args, cwd, env } = windowsCommand(root.path, expected(root), name,
          inbox && expected(inbox), revision);
        const child = spawn(shell, args, { cwd, env, windowsHide: true, timeout: 300000, stdio: ["ignore", "pipe", "ignore"] });
        const complete = new Promise<boolean>(resolve => {
          child.once("error", () => resolve(false));
          child.once("close", code => resolve(code === 0));
        });
        try {
          let bytes = 0;
          for await (const chunk of child.stdout) {
            bytes += chunk.length;
            check(bytes <= Number(before.size));
            yield chunk as Buffer;
          }
          check(await complete && bytes === Number(before.size));
        } finally { if (child.exitCode === null) child.kill(); }
      }
    } else {
      yield* posixSnapshot(root, inbox, join(inbox?.path ?? root.path, name), name, stamp, Number(before.size));
    }
    check(version(verify(), MAX_BLOB_BYTES) === stamp);
  } catch { throw Error("Project source unavailable or changed"); }
}

async function* posixSnapshot(root: ProjectRoot, inbox: ProjectRoot | undefined, path: string, name: string,
    stamp: string, bytes: number) {
  let parent: number | undefined, device: string | undefined;
  try {
    if (process.platform === "linux") {
      parent = linuxDirectory(root.path, fd => {
        check(id(fstatSync(fd, { bigint: true })) === expected(root));
        device = mount(fd);
        const hold = (dir: number) => openSync(proc(dir), constants.O_RDONLY | constants.O_DIRECTORY);
        return inbox ? linuxDirectory("CAM-Inbox", dir => {
          check(id(fstatSync(dir, { bigint: true })) === expected(inbox));
          return hold(dir);
        }, fd, device) : hold(fd);
      });
    } else check(process.platform === "darwin" && !inbox);
    const file = await open(parent === undefined ? path : proc(parent) + "/" + name, flags);
    try {
      const verify = () => {
        if (parent !== undefined) check(readlinkSync(proc(file.fd)) === path && mount(file.fd) === device);
        check(version(fstatSync(file.fd, { bigint: true }), MAX_BLOB_BYTES) === stamp &&
          version(lstatSync(path, { bigint: true }), MAX_BLOB_BYTES) === stamp);
      };
      verify();
      const block = Buffer.allocUnsafe(Math.min(256 * 1024, bytes));
      let digest: string | undefined;
      for (const compare of [false, true]) {
        const hash = createHash("sha256");
        for (let pos = 0; pos < bytes;) {
          const { bytesRead } = await file.read(block, 0, Math.min(bytes - pos, block.length), pos);
          check(bytesRead > 0);
          const chunk = block.subarray(0, bytesRead);
          hash.update(chunk);
          if (!compare) yield chunk;
          pos += bytesRead;
        }
        verify();
        if (compare) check(hash.digest("hex") === digest);
        else digest = hash.digest("hex");
      }
    } finally { await file.close(); }
  } finally { if (parent !== undefined) closeSync(parent); }
}
