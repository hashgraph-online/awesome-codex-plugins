// A pin identifies the directory already chosen by the user. It conveys no
// authority by itself. Only the trusted grant store may supply one to a read.
import { execFileSync } from "node:child_process";
import { closeSync, constants, fstatSync, lstatSync, openSync, readFileSync, readlinkSync,
  readSync, realpathSync, statfsSync, type BigIntStats } from "node:fs";
import { join, parse, sep } from "node:path";
import { inspectWav } from "./wav.ts";
import { windowsReader } from "./windows-reader.ts";

export type ProjectRoot = Readonly<{ path: string; dev: string; ino: string; born: string }>;
const windows = process.platform === "win32";
const MAX = 64 * 1024 * 1024;

function check(ok: unknown): asserts ok {
  if (!ok) throw Error("Project WAV unavailable or changed");
}

function validate(part: string) {
  check(part && part.length <= 255 && !/[\\/:*?"<>|\x00-\x1f]|[. ]$/.test(part) &&
    !/^(con|conin\$|conout\$|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³]) *(?:\.|$)/i.test(part));
}

function rootPath(work: string) {
  check(typeof work === "string" && work.isWellFormed() && work.length <= 4096);
  if (windows) check(/^[A-Za-z]:[\\/]/.test(work));
  else check(process.platform === "linux" && work.startsWith("/"));
  const path = windows ? work.replaceAll("/", "\\").replace(/\\$/, "") : work.replace(/\/$/, "");
  path.slice(windows ? 3 : 1).split(sep).forEach(validate);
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
function windowsSource(path: string, pin?: string, file?: string) {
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
  const command = "$ErrorActionPreference='Stop'\nAdd-Type -TypeDefinition $env:CAM_READER\n" +
    "[ProjectWav]::Run($env:CAM_ROOT, $env:CAM_PIN, $env:CAM_WAV)";
  return execFileSync(shell,
    ["-NoLogo", "-NoProfile", "-NonInteractive", "-Command", command], {
      cwd, windowsHide: true, timeout: 15000, maxBuffer: MAX, stdio: ["ignore", "pipe", "ignore"],
      env: { SystemRoot, TMP, TEMP, CAM_ROOT: path, CAM_PIN: pin, CAM_WAV: file, CAM_READER: windowsReader },
    });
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
    parts.forEach(validate);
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

function version(s: BigIntStats) {
  check(s.isFile() && s.nlink === 1n && s.size > 0n && s.size <= BigInt(MAX));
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
